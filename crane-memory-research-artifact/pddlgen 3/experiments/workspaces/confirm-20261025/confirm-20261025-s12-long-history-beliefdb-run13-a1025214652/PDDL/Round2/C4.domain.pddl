(define (domain crane-blocks-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x - block)
    (flagged ?x - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (flagged ?t)) (not (marked ?b)) (not (sealed ?b)) (not (heavy ?b)))
    :effect (and (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (not (table-full ?t)))
  )

  (:action pickup-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (flagged ?t)) (not (marked ?b)) (not (sealed ?b)) (heavy ?b) (heavy-capable ?c))
    :effect (and (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (not (table-full ?t)))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (ontable ?b ?t) (clear ?b) (handempty ?c) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (not (marked ?b)) (not (sealed ?b)) (not (heavy ?b)))
    :effect (and (holding ?c ?b) (clear ?under) (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (not (marked ?b)) (not (sealed ?b)) (heavy ?b) (heavy-capable ?c))
    :effect (and (holding ?c ?b) (clear ?under) (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (on ?b ?under) (clear ?b) (handempty ?c) (not (holding ?c ?b)) (not (clear ?under)))
  )
)
