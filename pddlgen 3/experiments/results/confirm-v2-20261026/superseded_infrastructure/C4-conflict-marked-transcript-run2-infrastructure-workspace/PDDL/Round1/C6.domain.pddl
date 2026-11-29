(define (domain crane-blocks-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x - block)
    (flagged ?x - table)
    (handempty ?x - crane)
    (heavy ?x - block)
    (heavy-capable ?x - crane)
    (marked ?x - block)
    (on ?x1 - block ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x - block)
    (table-full ?x - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action putdown-to-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (ontable ?b ?t))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (sealed ?b)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (on ?b ?under) (not (clear ?under)))
  )
)
