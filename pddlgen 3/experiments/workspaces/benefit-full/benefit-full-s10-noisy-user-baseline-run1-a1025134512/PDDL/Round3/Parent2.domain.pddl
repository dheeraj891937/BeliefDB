(define (domain blocksworld-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
  (:predicates
    (clear ?x - block)
    (flagged ?x - table)
    (handempty ?x - crane)
    (heavy ?x - block)
    (heavy-capable ?x - crane)
    (marked ?x - block)
    (on ?x1 - block ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x - object)
    (table-full ?x - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)))
  )

  (:action pickup-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (not (flagged ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (on ?b ?under) (heavy ?b))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)) (not (sealed ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?under)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)))
  )
)
