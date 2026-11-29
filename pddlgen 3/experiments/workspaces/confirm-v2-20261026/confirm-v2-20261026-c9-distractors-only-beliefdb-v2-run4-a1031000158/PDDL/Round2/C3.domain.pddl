(define (domain crane-blocks-immovable-marked)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 ?x2 - object)
    (ontable ?x1 ?x2 - object)
    (sealed ?x - object)
    (table-full ?x - object)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pickup-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under) (holding ?c ?b))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under) (holding ?c ?b))
  )

  (:action putdown-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)))
  )
)
