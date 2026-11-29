(define (domain crane-blocks-c6-ref)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x1 - object)
    (flagged ?x1 - object)
    (handempty ?x1 - object)
    (heavy ?x1 - object)
    (heavy-capable ?x1 - object)
    (marked ?x1 - object)
    (on ?x1 ?x2 - object)
    (ontable ?x1 ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (not (sealed ?c)) (not (sealed ?b)) (ontable ?b ?t) (clear ?b) (not (heavy ?b)) (not (flagged ?t)) (not (sealed ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (not (sealed ?c)) (not (sealed ?b)) (heavy-capable ?c) (ontable ?b ?t) (clear ?b) (heavy ?b) (not (flagged ?t)) (not (sealed ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (not (sealed ?c)) (not (sealed ?b)) (on ?b ?under) (clear ?b) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (not (sealed ?c)) (not (sealed ?b)) (heavy-capable ?c) (on ?b ?under) (clear ?b) (heavy ?b))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (clear ?under))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (sealed ?c)) (not (flagged ?t)) (not (sealed ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (not (sealed ?c)) (clear ?under) (not (marked ?under)) (not (sealed ?under)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (on ?b ?under) (not (clear ?under)) (clear ?b))
  )
)
